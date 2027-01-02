#!/usr/bin/env python3
"""경기도·의정부·양주의 아파트 계약 수 받아 오기(하루 한 번, GitHub Actions, 2027-01-02 사용자 "경기도 평균과 의정부 평균과도 넣어줘") → okjeong/gg.json
계약 = deal.py와 같은 국토교통부 아파트 매매·전월세 실거래가. 세대수 = 한국부동산원 공동주택 단지 식별정보(data.go.kr 15106861, 석 달마다 올라오는 파일 하나, 열쇠 필요 없음). 지도의 '매매·전세·월세 계약 수' 창이 우리 동네와 견주는 선으로 씀
{at 받은 날, m {달: {시군구: [세대수, 매매, 새 전세, 새 월세], …}, …}}: 시군구 = 41 경기도 전체 · 41150 의정부 · 41630 양주(우리 지도의 셈과 맞는지 볼 때만). 24달
- 세는 기준은 지도(deal.py의 sn·jn·jw)와 같음: 취소·직거래(매매)·갱신(전월세)을 빼고, 임대 단지를 뺌. 임대 회사가 정한 값의 월세도 뺌
- 세대수와 계약을 같은 단지에서만 셈: 땅 번호(없으면 이름)로 이은 단지 가운데 신고가 한 번이라도 있던 곳. 세대수는 그 달에 이미 입주한 단지만(사용승인한 달부터)
- 임대 단지 = 2년 동안 매매가 한 건도 없고 K-apt 분양형태가 '임대'인 곳. K-apt에서 못 찾은 곳도 팔린 적이 없으면 뺌(2)
- 평소에는 최근 NEAR달만 다시 받고, 매달 FULL일과 빠진 달이 있을 때는 그 달들도. FULL일에는 단지 파일도 새로
- .github/gg_apt.json {단지번호: [이름, 시군구, 동·리, 땅 번호, 세대수, 사용승인한 달, 0 분양·1 임대·2 모름, 1이면 신고가 이어진 적 있음]}
K-apt 기본 정보는 한 곳에 10초 넘게 걸릴 때가 있어(1/2) 모든 단지를 묻지 않음. 기록(로그)은 누구나 볼 수 있으니 주소·인증키를 절대 찍지 말 것."""
import collections, concurrent.futures as cf, csv, http.cookiejar, io, json, os, re, sys, time, urllib.parse, urllib.request

import deal, fee
from steady import MISS

OUT, APT, PART, NEAR, FULL, MANY = 'okjeong/gg.json', '.github/gg_apt.json', '.github/gg_part.json', 4, 6, 8   # PART = 시간이 모자라 덜 받았을 때만 생김(다음 차례에 이어서 받고 지움)
AREA = {'41': '경기도', '41150': '의정부', '41630': '양주'}
NEW = ('41591', '41593', '41595', '41597')   # 화성시의 새 구(단지 파일은 아직 옛 번호). 잇기는 시(번호 앞 네 자리)로 하므로 옛것이든 새것이든 됨
text, num, T0, LONG = deal.text, fee.num, time.time(), 2700


def short(t):
    return re.sub(r'[^0-9A-Za-z가-힣]|아파트|주상복합', '', t or '').lower()


def book(b):
    """단지 파일 → {단지번호: [...]}. 단지종류 1 = 아파트"""
    out = {}
    for r in csv.DictReader(io.StringIO(b.decode('utf-8-sig' if b[:3] == b'\xef\xbb\xbf' else 'cp949', 'replace'))):
        pnu, m = r['필지고유번호'].strip(), re.match(r'경기도 (?:\S+[시군구] )+((?:\S+[읍면] )?\S+) ?((?:산 ?)?\d+(?:-\d+)?)$', r['주소'].strip())
        if pnu.startswith('41') and r['단지종류'].strip() == '1' and m and num(r['세대수']):
            out[r['단지고유번호'].strip()] = [r['단지명_공시가격'] or r['단지명_건축물대장'] or r['단지명_도로명주소'], pnu[:5], m.group(1).replace(' ', ''), m.group(2).replace(' ', ''), int(num(r['세대수'])), int(re.sub(r'\D', '', r['사용승인일'])[:6] or 0), 2, 0]
    if len(out) < 7000:
        raise ValueError('단지 파일이 너무 작음')
    return out


def download():
    pk = '15106861'
    ua = {'User-Agent': 'Mozilla/5.0', 'Referer': f'https://www.data.go.kr/data/{pk}/fileData.do'}
    o = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    get = lambda u: o.open(urllib.request.Request(u, headers=ua), timeout=90).read()
    d = re.search(rf"fn_fileDataDown\('{pk}', '(uddi:[^']+)'", get(ua['Referer']).decode()).group(1)
    a = re.search(r'"atchFileId"\s*:\s*"([^"]+)"', get('https://www.data.go.kr/tcs/dss/selectFileDataDownload.do?' + urllib.parse.urlencode({'publicDataPk': pk, 'publicDataDetailPk': d, 'atchFileId': '', 'fileDetailSn': '1'})).decode()).group(1)
    return get(f'https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId={a}&fileDetailSn=1')


def rents(A, ask):
    """팔린 적 없는 단지들이 임대인지 K-apt에 물음. 못 물으면 모름(2)으로 둠"""
    L, page = [], 1
    while True:
        b = fee.call('AptListService4', 'getSidoAptList4', sidoCode='41', numOfRows=1000, pageNo=page)
        got = fee.items(b)
        L += got
        if not got or len(L) >= num(b.get('totalCount')):
            break
        page += 1
    K = collections.defaultdict(set)
    for r in L:
        K[str(r.get('bjdCode') or '')[:4], short(r.get('kaptName'))].add(r['kaptCode'])

    def one(c):
        k = K.get((A[c][1][:4], short(A[c][0])), ())
        if len(k) != 1 or time.time() > T0 + LONG:
            return c, 2
        b = fee.item(fee.call('AptBasisInfoServiceV6', 'getAphusBassInfoV6', tries=3, kaptCode=next(iter(k))))
        t = str(b.get('codeSaleNm') or '').strip()
        return c, 1 if t == '임대' else 0 if t else 2
    n = 0
    with cf.ThreadPoolExecutor(MANY) as ex:
        for f in cf.as_completed([ex.submit(one, c) for c in ask]):
            try:
                c, A_ = f.result()
                A[c][6] = A_; n += A_ < 2
            except fee.ApiError:
                pass
    print('팔린 적 없는 단지', len(ask), 'K-apt에서 확인', n)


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
    if not A or fee.NOW.day == FULL:
        try:
            B = book(download())
            A = {c: v[:6] + A.get(c, v)[6:] for c, v in B.items()}
        except Exception as e:
            print('단지 파일은 지난 것 그대로', type(e).__name__)
            if not A:
                return MISS
    sggs = sorted({v[1] for v in A.values()} | set(NEW))
    yms = list(deal.months())
    want = [ym for i, ym in enumerate(yms) if i < NEAR or fee.NOW.day == FULL or ym not in have]
    print('시군구', len(sggs), '받을 달', len(want), flush=True)
    lot, name = collections.defaultdict(list), collections.defaultdict(set)
    for c, v in A.items():
        lot[v[1][:4], v[2], v[3]].append(c)
        name[v[1][:4], v[2], short(v[0])].add(c)
    M, N, near, LATE = collections.defaultdict(lambda: collections.Counter()), collections.Counter(), {}, []

    def find(r, g):
        """땅 번호가 같은 단지(여럿이면 이름이 같은 것, 없으면 큰 것), 없으면 그 동의 같은 이름, 없으면 같은 단지의 다른 신고로"""
        dong, n, seq = text(r, 'umdNm').replace(' ', ''), short(text(r, 'aptNm')), text(r, 'aptSeq')
        L, s = lot.get((g[:4], dong, text(r, 'jibun'))), name.get((g[:4], dong, n), ())
        c = next((c for c in L if c in s), None) or max(L, key=lambda c: A[c][4]) if L else next(iter(s)) if len(s) == 1 else near.get(seq)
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
            if k:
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
        ym, (seen, C, odd, lost) = j.split()[2], got[j]; LATE.append((ym, C))
        N['이음'] += sum(map(sum, C.values())); N['못 이음'] += lost
        for c in seen:
            if c in A:
                A[c][7] = 1
        for r in odd:
            if same[tuple(r)] < deal.SAME:
                C.setdefault(r[0], [0, 0, 0])[2] += 1
    sold = {c for ym, C in LATE for c, v in C.items() if v[0]}
    for c in sold:
        A[c][6] = 0
    ask = [c for c in {c for ym, C in LATE for c in C} - sold if A[c][6] == 2]
    if ask:
        try:
            rents(A, ask)
        except fee.ApiError as e:
            print('K-apt 목록을 못 받음', e)
    for ym, C in LATE:
        for c, v in C.items():
            if A[c][6]:
                N['임대라 뺌'] += sum(v)
                continue
            for g in ('41', A[c][1]):
                for k in (1, 2, 3):
                    M[ym, g][k] += v[k - 1]
    by = collections.Counter()
    for j in jobs:
        by[j.split()[1]] += sum(map(sum, got[j][1].values()))
    print('시군구마다', dict(by))   # 옛 번호와 새 번호가 같은 거래를 두 번 주지 않는지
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
