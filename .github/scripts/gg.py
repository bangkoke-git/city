#!/usr/bin/env python3
"""경기도·의정부·양주의 아파트 계약 수 받아 오기(하루 한 번, GitHub Actions, 2027-01-02 사용자 "경기도 평균과 의정부 평균과도 넣어줘") → okjeong/gg.json
자료·인증키는 deal.py와 같음(국토교통부 아파트 매매·전월세 실거래가) + K-apt 단지 목록과 기본 정보(세대수, 분양·임대). 지도의 '새 매매·전세·월세 계약' 창이 우리 동네와 견주는 선으로 씀
{at 받은 날, m {달: {시군구: [세대수, 매매, 새 전세, 새 월세], …}, …}}: 시군구 = 41 경기도 전체 · 41150 의정부 · 41630 양주(우리 지도의 셈과 맞는지 볼 때만). 24달
- 세는 기준은 지도(deal.py의 jn·jw·sn)와 같음: 취소·직거래(매매)·갱신(전월세)을 빼고, 임대 단지를 뺌. 임대 회사가 정한 값의 월세도 뺌
- 세대수와 계약을 같은 단지에서만 셈: K-apt에 있고, 이번에 본 신고가 한 번이라도 이어진 단지만. K-apt에 없는 작은 아파트는 양쪽 모두에서 빠짐. 세대수는 그 달에 이미 입주한 단지만(사용승인한 달부터)
- 평소에는 최근 NEAR달만 다시 받고, 매달 FULL일과 빠진 달이 있을 때는 그 달들도. 단지 정보는 새 단지만 물음(.github/gg_apt.json {단지코드: [이름, 시군구, 동·리, 땅 번호, 세대수, 사용승인한 달, 1이면 임대, 1이면 신고가 이어진 적 있음]})
- 경기도는 구·시가 마흔 곳이 넘어 한 달에 두 번 x 마흔여 번 물음. 시군구 목록은 K-apt 목록에서 저절로(구가 새로 나뉘어도 할 일 없음)
기록(로그)은 누구나 볼 수 있으니 주소·인증키를 절대 찍지 말 것."""
import collections, concurrent.futures as cf, json, os, re, sys, time

import deal, fee
from steady import MISS

OUT, APT, PART, NEAR, FULL, MANY = 'okjeong/gg.json', '.github/gg_apt.json', '.github/gg_part.json', 4, 6, 8   # PART = 시간이 모자라 덜 받았을 때만 생김(다음 차례에 이어서 받고 지움)
AREA = {'41': '경기도', '41150': '의정부', '41630': '양주'}
text, num, T0, LONG = deal.text, fee.num, time.time(), 2700


def short(t):
    return re.sub(r'[^0-9A-Za-z가-힣]|아파트|주상복합', '', t or '').lower()


def listing():
    L, page = [], 1
    while True:
        b = fee.call('AptListService4', 'getSidoAptList4', sidoCode='41', numOfRows=1000, pageNo=page)
        got = fee.items(b)
        L += got
        if not got or len(L) >= num(b.get('totalCount')):
            return {r['kaptCode']: r for r in L if r.get('kaptCode')}
        page += 1


def detail(code):
    if time.time() > T0 + LONG:   # 처음 받을 때만: 다 못 받으면 받은 만큼 적어 두고 다음 차례에 이어서
        raise fee.ApiError('시간이 모자람')
    b = fee.item(fee.call('AptBasisInfoServiceV6', 'getAphusBassInfoV6', kaptCode=code))
    m = re.search(r'(\S+[동리가])\s+(?:산\s*)?([1-9]\d*(?:-[1-9]\d*)?)(?=\s|$)', b.get('kaptAddr') or '')
    use = re.sub(r'\D', '', str(b.get('kaptUsedate') or ''))[:6]
    return [b.get('kaptName') or '', str(b.get('bjdCode') or '')[:5], m.group(1) if m else '', m.group(2) if m else '', int(num(b.get('kaptdaCnt')) or num(b.get('hoCnt'))), int(use or 0), int(str(b.get('codeSaleNm') or '').strip() == '임대'), 0]


def fetch(svc, sgg, ym):
    rows, page = [], 1
    while True:
        b = fee.call(svc, 'get' + svc, LAWD_CD=sgg, DEAL_YMD=ym, numOfRows=1000, pageNo=page)
        got, total = fee.items(b), int(num(b.get('totalCount')))
        rows += got
        if len(rows) >= total:
            return rows
        if not got:
            raise fee.ApiError(f'{svc} {ym}: 일부만 받음')
        page += 1


def main():
    if not fee.reachable():
        print('정부 서버에 연결 안 됨 → 이번에는 건너뜀')
        return MISS
    was, A = deal.read(OUT), deal.read(APT)
    have = was.get('m', {})
    try:
        L = listing()
    except fee.ApiError as e:   # 단지 목록 서버만 안 될 때가 있음(1/2): 지난 목록으로
        if not A:
            raise
        print('단지 목록은 지난 것 그대로', e)
        L = A
    todo = [c for c in L if not A.get(c) or not A[c][4]]
    print('K-apt 경기도 단지', len(L), '새로 물을 곳', len(todo), flush=True)
    stop = None
    with cf.ThreadPoolExecutor(MANY) as ex:
        jobs = {ex.submit(detail, c): c for c in todo}
        for i, f in enumerate(cf.as_completed(jobs)):
            try:
                A[jobs[f]] = f.result()
            except fee.ApiError as e:
                stop = e
            if i % 1000 == 999:
                print('단지 정보', i + 1, flush=True)
    A = {c: v for c, v in A.items() if c in L}
    if stop:
        print('단지 정보를 다 못 받음', sum(c not in A for c in L), '곳', stop)
    save(APT, A)
    if sum(c not in A for c in L) > len(L) * .02:
        return MISS
    sggs = sorted({v[1] for v in A.values() if v[1]})
    yms = list(deal.months())
    want = [ym for i, ym in enumerate(yms) if i < NEAR or fee.NOW.day == FULL or ym not in have]
    print('시군구', len(sggs), sggs, '받을 달', len(want), flush=True)
    lot, name = {}, collections.defaultdict(set)
    for c, v in A.items():
        lot[v[1], v[2], v[3]] = c
        name[v[1], v[2], short(v[0])].add(c)
    M, N, near = collections.defaultdict(lambda: collections.Counter()), collections.Counter(), {}

    def find(r, g):
        dong = text(r, 'umdNm').split(' ')[-1]
        seq = text(r, 'aptSeq')
        c = lot.get((g, dong, text(r, 'jibun')))
        if not c:
            s = name.get((g, dong, short(text(r, 'aptNm'))), ())
            c = next(iter(s)) if len(s) == 1 else near.get(seq)
        if c and seq:
            near[seq] = c
        return c
    def part(s, g, ym):
        """한 시군구·한 달 → [이은 단지들, {단지: [매매, 전세, 월세]}, 500만 원 단위가 아닌 보증금의 월세들, 못 이은 수]"""
        if time.time() > T0 + LONG:
            raise fee.ApiError('시간이 모자람')
        seen, C, odd, lost = set(), {}, [], 0
        for r in deal.once(fetch(s, g, ym)):
            k = 0
            if s.endswith('Dev'):
                if text(r, 'cdealType') or text(r, 'dealingGbn') == '직거래':
                    continue
                k = 1
            elif text(r, 'contractType') != '갱신':
                k = 3 if num(r.get('monthlyRent')) else 2
            c = find(r, g)
            if not c:
                lost += 1
                continue
            seen.add(c)
            if k and not A[c][6]:
                d = int(num(r.get('deposit')))
                if k == 3 and d % 500:
                    odd.append([c, text(r, 'excluUseAr'), d, int(num(r.get('monthlyRent')))])
                else:
                    C.setdefault(c, [0, 0, 0])[k - 1] += 1
        return [sorted(seen), C, odd, lost]
    jobs, got = [f'{s} {g} {ym}' for ym in want for g in sggs for s in ('RTMSDataSvcAptTradeDev', 'RTMSDataSvcAptRent')], deal.read(PART)
    if got.get('at', '')[:6] != fee.NOW.strftime('%Y%m'):
        got = {'at': fee.NOW.strftime('%Y%m%d')}
    todo, stop = [j for j in jobs if j not in got], None
    with cf.ThreadPoolExecutor(MANY) as ex:
        ask = {ex.submit(part, *j.split()): j for j in todo}
        for i, f in enumerate(cf.as_completed(ask)):
            try:
                got[ask[f]] = f.result()
            except fee.ApiError as e:
                stop = e
            if i % 300 == 299:
                print('거래', i + 1, '/', len(todo), int(time.time() - T0), '초', flush=True)
    if stop:
        print('거래를 다 못 받음', sum(j not in got for j in jobs), '/', len(jobs), stop)
        with open(PART, 'w', encoding='utf-8') as f:
            json.dump(got, f, separators=(',', ':'))
        return MISS
    if os.path.exists(PART):
        os.remove(PART)
    same = collections.Counter(tuple(r) for j in jobs for r in got[j][2])
    for j in jobs:
        ym, (seen, C, odd, lost) = j.split()[2], got[j]
        N['이음'] += sum(map(sum, C.values())); N['못 이음'] += lost
        for c in seen:
            if c in A:
                A[c][7] = 1
        for r in odd:
            if same[tuple(r)] < deal.SAME:
                C.setdefault(r[0], [0, 0, 0])[2] += 1
        for c, v in C.items():
            for g in ('41', A[c][1]) if c in A else ():
                for k in (1, 2, 3):
                    M[ym, g][k] += v[k - 1]
    print('이은 비율', dict(N), '이어진 단지', sum(v[7] for v in A.values()), '/', len(A))
    out = {ym: have[ym] for ym in yms if ym in have and ym not in want}
    for ym in want:
        out[ym] = {g: [sum(v[4] for v in A.values() if v[7] and not v[6] and v[5] <= int(ym) and v[1].startswith(g)), *(M[ym, g][k] for k in (1, 2, 3))] for g in AREA}
    out = {ym: out[ym] for ym in reversed(yms)}
    for g, n in AREA.items():
        print(n, [(ym, *out[ym][g]) for ym in out])
    save(APT, A)
    if out != have:
        with open(OUT, 'w', encoding='utf-8') as f:
            f.write(json.dumps({'at': fee.NOW.strftime('%Y%m%d'), 'm': out}, separators=(',', ':')) + '\n')
        print('저장')
    return 0


def save(p, A):
    with open(p, 'w', encoding='utf-8') as f:
        f.write('{\n' + ',\n'.join(f'{json.dumps(c)}:{json.dumps(A[c], ensure_ascii=False, separators=(",", ":"))}' for c in sorted(A)) + '\n}\n')


if __name__ == '__main__':
    try:
        sys.exit(main())
    except fee.ApiError as e:
        print('받다가 멈춤(지난 값 유지)', e)
        sys.exit(MISS)
