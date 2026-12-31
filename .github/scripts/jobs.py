#!/usr/bin/env python3
"""일하는 사람 수(2026-12-31 사용자) → okjeong/jobs.json. 국민연금공단 '국민연금 가입 사업장 내역'(공공데이터포털 15083277, 달마다, 인증키 없음, 이용 제한 없음)
{ym 자료의 달, id 파일 번호, v 받는 법의 지문,
 site {지도 공사장 이름: {n 모두, k [[공사 갈래, 명], …], t 덧붙일 말}}, st {어린이집·병원·약국·가게 이름: 명},
 dong {법정동: {n 명, c 일터 수, w 그 달에 새로 온 사람, top [[이름, 명, x, z(자리를 알 때만)], …]}}, apt {단지: 법정동}, new [[이름, 갈래, x, z, 'YYYY-MM', 명], …]}
- ★ 그만둔 사람 수(상실가입자수)는 읽지도 적지도 않음
- 학교·유치원은 넣지 않음: 선생님은 사학연금·공무원연금이라 국민연금 인원이 실제보다 훨씬 적음
- 공사장 = job_map.json과 plan_map.json의 lh. 같은 이름의 일용·상용을 모두 더함. 3명보다 적은 업체는 자료에 없음
- 이름 잇기 = 띄어쓰기·회사 표시를 뺀 글자가 같고, 양쪽에서 하나뿐이고, 길 이름이 어긋나지 않을 때만
- new = 최근 RECENT달 안에 새로 가입한 가게·병원 가운데 지도 자리를 아는 곳. 가입한 날이라 문을 연 날과 다를 수 있음
기록(로그)은 누구나 볼 수 있으니 인증키를 절대 찍지 말 것."""
import collections, csv, hashlib, http.cookiejar, io, json, os, re, sys, urllib.parse, urllib.request

import deal, fee, info, kid
from steady import MISS

OUT, PK, RECENT = 'okjeong/jobs.json', '15083277', 6
TRADE = [('뼈대', r'골조|철근|콘크리트|철콘|형틀|PC납품|구조물'), ('소방', r'소방'), ('전기·통신', r'전기|통신'), ('기계 설비', r'설비|에어컨|가스배관|기계|환기'), ('터널', r'터널|정거장|개착'),
         ('땅·조경', r'토목|토공|흙막이|파일공사|조경|노반'), ('실내·마감', r'내장|수장|도배|타일|도장|방수|석공사|조적|미장|습식|창호|유리|금속|잡철|욕실|목공사|가구|마루')]
MAKE = [('뼈대', '콘크리트 및 철근|철골'), ('소방', '소방'), ('전기·통신', '전기|통신'), ('기계 설비', '배관|기계ㆍ장비'), ('땅·조경', '토공|조경|파일|보링')]
KINDS = [('마트', '슈퍼마켓|종합 소매'), ('약국', '의약품'), ('병원', '의원|병원'), ('카페', '커피|비알코올'), ('빵집', '제과|빵'), ('음식점', '음식점|피자|치킨|분식|주점'), ('반찬 가게', '반찬'), ('미용실', '미용|이용업'), ('운동', '체력|스포츠|무도장|수영'), ('학원', '학원|교습'), ('놀이', '게임방|노래|오락'), ('가게', '소매업|서점|안경')]


def norm(t):
    return re.sub(r'\(?[(（](주|유|직장|의)[)）]|㈜|주식회사|유한회사|의료법인|[^0-9A-Za-z가-힣]', '', t).lower()


def street(t):
    m = re.findall(r'([가-힣]+\d*(?:로|길)(?:\d+[가-힣]*길)?)(?=\s|\d|$)', re.sub(r'(\d+)\s*번길', r'\1번길', t or ''))
    return m[-1] if m else ''


def nps(have):
    """양주시 줄들, 파일 번호. 파일 번호가 have와 같으면 (None, 번호)"""
    ua = {'User-Agent': 'Mozilla/5.0', 'Referer': f'https://www.data.go.kr/data/{PK}/fileData.do'}
    o = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    get = lambda u, t=60: o.open(urllib.request.Request(u, headers=ua), timeout=t)
    d = re.search(rf"fn_fileDataDown\('{PK}', '(uddi:[^']+)'", get(ua['Referer']).read().decode()).group(1)
    a = re.search(r'"atchFileId"\s*:\s*"([^"]+)"', get('https://www.data.go.kr/tcs/dss/selectFileDataDownload.do?' + urllib.parse.urlencode({'publicDataPk': PK, 'publicDataDetailPk': d, 'atchFileId': '', 'fileDetailSn': '1'})).read().decode()).group(1)
    if a == have:
        return None, a
    out = []
    with get(f'https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId={a}&fileDetailSn=1', 300) as r:
        R = csv.reader(io.TextIOWrapper(r, encoding='cp949', errors='replace', newline=''))
        head = [re.sub(r'\s', '', h) for h in next(R)]
        at = lambda w: next(i for i, h in enumerate(head) if w in h)
        C = [at(w) for w in ('자료생성', '사업장명', '가입상태', '지번', '도로명', '고객법정동주소코드' if any('고객법정동' in h for h in head) else '법정동', '업종코드명', '적용일자', '가입자수', '신규')]
        for r in R:
            if len(r) > max(C) and r[C[5]].startswith('41630') and r[C[2]].strip() == '1':
                q = [r[i].strip() for i in C]
                out.append({'ym': q[0], 'n': re.sub(r'\s+', ' ', q[1]), 'dong': m.group(1) if (m := re.search(r' ([가-힣0-9]+동)$', q[3])) else '', 'road': q[4], 'job': q[6], 'day': q[7], 'p': int(fee.num(q[8])), 'w': int(fee.num(q[9]))})
    return out, a


def trade(t, job):
    tail = re.split(r'신축\s*공사|공사\s*\d*공구|주택\s?사업|건설공사|공동주택 중', t, maxsplit=1)[-1]
    for T, s in ((TRADE, tail), (TRADE, re.sub(r'.*?(주택|아파트|BL)', '', t)), (MAKE, job)):
        for k, p in T:
            if re.search(p, s):
                return k
    return '그 밖'


def sites(Y):
    here = lambda f: json.load(open(os.path.join(fee.HERE, f), encoding='utf-8'))
    M = {k: v for k, v in here('job_map.json').items() if k[0] != '_'}
    for k, p in here('plan_map.json').items():
        m = re.match(r'양주(옥정|회천)\((\d+)블록\)', p.get('lh') or '') if k != '_' else None
        if m and k not in M:
            M[k] = {'yes': rf'{m[1]}(지구)?\s*A-?{m[2]}BL'}
    out, used = {}, set()
    for k, q in M.items():
        by = collections.Counter()
        for i, r in enumerate(Y):
            if re.search(q['yes'], r['n']) and not re.search(q.get('no') or '$^', r['n']) and re.search('일용|상용|공사', r['n']) and not re.search('관리|입주자|경비|미화|청소', r['n']):
                by[trade(r['n'], r['job'])] += r['p']
                used.add(i)
        n = sum(by.values())
        if n >= 3:
            out[k] = {'n': n, 'k': sorted(([a, b] for a, b in by.items()), key=lambda e: (e[0] == '그 밖', -e[1])), **({'t': q['t']} if q.get('t') else {})}
    for i, r in enumerate(Y):
        if i not in used and re.search('신축|건설공사', r['n']):
            print('안 이은 공사', r['n'], r['p'])
    return out


def places():
    """지도에 자리가 있는 곳: [국민연금에서 찾을 이름, 지도 이름, 길 이름, x, z]. 지도 이름 '' = 상가 자료(인원 창은 없고 자리만), x = 0 자리 모름"""
    with open(os.path.join(fee.HERE, 'job_map.json'), encoding='utf-8') as f:
        L = [[n, k, '', x, z] for k, (n, x, z) in json.load(f)['_place'].items()]
    for r in deal.read('okjeong/daycare.json').get('c', []):
        L.append([r[0], r[0], street(r[3]), r[6], r[7]])
    for r in deal.read('okjeong/clinic.json').get('c', []):
        L.append([r[0], r[0], street(r[6]), r[3], r[4]])
    for n in deal.read('okjeong/hosp.json').get('h', {}):
        L.append([n, n, '', 0, 0])
    for k, v in deal.read('okjeong/shop.json').get('q', {}).items():
        L += [[r[0], r[0], '', r[1], r[2]] for r in v]
    try:
        kid.stores()
    except kid.No as e:
        print('상가 자료 못 받음(자리를 아는 곳이 줄어듦)', e)
        return L, False
    for i in kid.LIFE:
        x, z = kid.place(float(i['lat']), float(i['lon']))
        if kid.inside(x, z):
            L += [[n, '', street(i.get('rdnmAdr')), round(x), round(z)] for n in {i.get('bizesNm') or '', (i.get('bizesNm') or '') + (i.get('brchNm') or '')} if n]
    return L, True


def main():
    old = deal.read(OUT)
    here = lambda f: open(os.path.join(fee.HERE, f), 'rb').read()
    v = hashlib.sha1(here('jobs.py') + here('job_map.json') + here('plan_map.json')).hexdigest()[:8]
    try:
        Y, fid = nps(old.get('id') if old.get('v') == v else None)
    except Exception as e:
        print('국민연금 자료 못 받음', type(e).__name__)
        return MISS
    if Y is None:
        print('새 달이 아직 없음')
        return 0
    if len(Y) < 1500:
        print('양주 줄이 너무 적음', len(Y))
        return MISS
    P, ok = places()
    if not ok:
        return MISS
    by, mp = collections.defaultdict(list), collections.defaultdict(list)
    for r in Y:
        by[norm(r['n'])].append(r)
    for p in P:
        mp[norm(p[0])].append(p)

    def spot(r):
        """국민연금 한 줄 → 지도의 곳(하나로 정해질 때만)"""
        L = [p for p in mp.get(norm(r['n']), []) if not (p[2] and street(r['road']) and p[2] != street(r['road']))]
        if not L or len(by[norm(r['n'])]) > 1:
            return None
        A = [a for a in L if a[3]]
        if any(abs(a[3] - A[0][3]) + abs(a[4] - A[0][4]) > 150 for a in A):
            return None
        q = next((p for p in L if p[1]), L[0])
        return [*q[:3], *(A[0][3:] if A else (0, 0))]
    st, new, near = {}, [], {}
    y, m = map(int, Y[0]['ym'].split('-')) if '-' in Y[0]['ym'] else (int(Y[0]['ym'][:4]), int(Y[0]['ym'][4:6]))
    q = y * 12 + m - RECENT
    since = f'{q // 12}-{q % 12 + 1:02d}'
    for r in Y:
        p = spot(r)
        near[id(r)] = p
        if p and p[1] and r['p']:
            st[p[1]] = r['p']
        if p and r['day'][:7] >= since and p[3] and '어린이집' not in r['n']:   # 어린이집은 문을 연 지 오래된 곳이 섞여서 뺌
            k = next((k for k, t in KINDS if re.search(t, r['job'])), '')
            if k:
                new.append([re.sub(r'\s*[(（]주[)）]\s*|주식회사\s*', '', r['n']), k, p[3], p[4], r['day'][:7], r['p']])
    D = {}
    for r in Y:
        if r['dong']:
            D.setdefault(r['dong'], []).append(r)
    dong = {}
    for d, L in D.items():
        top = [r for r in sorted(L, key=lambda r: -r['p']) if not re.search('일용|상용|학교|유치원|부대', r['n'])][:8]
        dong[d] = {'n': sum(r['p'] for r in L), 'c': len(L), 'w': sum(r['w'] for r in L), 'top': [[re.sub(r'\s*[(（]주[)）]\s*|주식회사\s*|\(직장\)', '', r['n']), r['p'], *(near[id(r)][3:] if near[id(r)] and near[id(r)][3] else [])] for r in top]}
    lots, _ = deal.lots()
    apt = {n: next((k.split(' ')[0] for k in ks if k.split(' ')[0] in dong), '') for n, ks in lots.items()}
    at = info.spots()
    known = {n: at[n] for n in at if apt.get(n)}
    for n, (x, z) in at.items():
        if not apt.get(n) and known:   # 입주 전 아파트는 가장 가까운 아파트의 동
            b = min(known, key=lambda k: (known[k][0] - x) ** 2 + (known[k][1] - z) ** 2)
            apt[n] = apt[b]
    out = {'ym': f'{y}-{m:02d}', 'id': fid, 'v': v, 'site': sites(Y), 'st': dict(sorted(st.items())), 'dong': dong, 'apt': {k: a for k, a in sorted(apt.items()) if a}, 'new': sorted(new, key=lambda r: (r[4], r[5]), reverse=True)}
    print('줄', len(Y), '명', sum(r['p'] for r in Y), '이은 곳', len(st), '새로', len(new), json.dumps(out['site'], ensure_ascii=False))
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('{' + ',\n'.join(f'{json.dumps(k)}: {json.dumps(x, ensure_ascii=False, separators=(",", ":"))}' for k, x in out.items()) + '}\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
