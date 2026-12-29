#!/usr/bin/env python3
"""전기차 충전기와 가까운 응급실의 자리(날마다 새벽, GitHub Actions ev.yml) → okjeong/ev.json, okjeong/er.json. 지금 비었는지는 중계 서버(.github/live/worker.js)가 따로 알려 줌.
충전기 = 한국환경공단 전기자동차 충전소 정보(data.go.kr 15076352, 양주시 전체를 한 번에), 응급실 = 국립중앙의료원 응급의료기관 정보(15000563). 인증키는 GitHub 비밀값 DATA_GO_KR_KEY.
ev.json {at, s: [[이름, 지도의 아파트 이름표(아파트가 아니면 ''), x, z, 주소, 제한(0 누구나 · 1 제한될 수 있음 · 2 입주민·관계자 전용), 여는 시간('' = 24시간), 1이면 주차 무료, [[운영하는 회사, 전화], …], [[충전소 번호, kW, 층(-1 = 지하 1층, 0 모름), '충전기 번호들'], …]], …]}
- 새 아파트: 할 일 없음. 공동주택 충전기를 같은 주소끼리 모아 가장 가까운 동(okjeong/near.json)의 단지로 이음. 정부 좌표가 어긋나 먼 것은 이름이 같을 때만
- 같은 단지에 회사가 여럿이면 모두 더함. 지도 밖의 충전소는 뺌
er.json {at, h: [[병원 번호, 짧은 이름, 갈래, 전화, x, z, 주소], …]} 지도 가운데에서 가까운 곳부터, RANGE m 안. 이름표가 지도 밖이어도 적음
기록(로그)에 주소·인증키를 찍지 말 것"""
import collections, json, math, os, re, statistics, sys

import deal, fee, kid
from steady import MISS, PART

EV, ER = 'okjeong/ev.json', 'okjeong/er.json'
NEAR, NAMED, RANGE = 50, 160, 16000   # 동까지 이만큼 가까우면 그 단지, 이름까지 같으면 이만큼, 응급실을 찾을 거리
CENTER = (-1200, 0)
FIX = {'부흥로 2021-7': '고읍 TS푸른솔 1차'}   # 이름과 자리로는 옆 단지와 헷갈리는 주소
NOT = re.compile(r'거주자|입주민|입주자|외부인|관계자|전용|비공용|종사자')
SHORT = {'A2100036': '포천우리병원', 'A2100040': '의정부성모병원', 'A2117994': '의정부을지대병원', 'A2100034': '의정부백병원', 'A2100043': '의정부병원(경기도의료원)', 'A2100031': '포천병원(경기도의료원)', 'A2100037': '현대병원(남양주)'}


def get(path, dec, **q):
    """자료 하나. 정부 서버가 답을 안 하면 ApiError"""
    import urllib.error, urllib.parse, urllib.request
    k = os.environ['DATA_GO_KR_KEY'].strip()
    u = f"https://apis.data.go.kr/{path}?serviceKey={k if '%' in k else urllib.parse.quote(k, safe='')}&{urllib.parse.urlencode(q)}"
    for n in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60) as f:
                return dec(f.read().decode('utf-8', 'replace'))
        except (OSError, ValueError) as e:
            why = f"{type(e).__name__} {getattr(e, 'code', '')}"   # 주소에 열쇠가 있으니 갈래만
    raise fee.ApiError(f'{path}: {why}')


def road(a):
    return re.sub(r'\s*\(.*', '', re.sub(r'\s+', ' ', a).replace('경기도 ', '').replace('경기 ', '').replace('양주시', '')).strip()


def tidy(t):
    """충전소 이름에서 회사가 붙인 군더더기를 뺌"""
    t = re.sub(r'^\s*(?:경기도?\s*양주시?|양주시?(?=\s))[\s_]*', '', t.strip())
    return re.sub(r'\s*(?:입주자대표회의|관리사무소|\(.*?\)|(?<=\D)\s\d{1,2}$)\s*', '', t).strip(' _') or t


def floor(r):
    n = re.search(r'\d+', r.get('floorNum') or '')
    return 0 if not n or not int(n[0]) or r.get('floorType') not in ('B', 'F') or int(n[0]) > 20 else int(n[0]) * (-1 if r['floorType'] == 'B' else 1)


def stations(rows, near):
    G = collections.defaultdict(list)
    for r in rows:
        if r.get('delYn') != 'Y' and float(r.get('lat') or 0) > 30:
            G[road(r['addr']), r['kind'] == 'H0'].append(r)
    out, apt, rest = {}, {}, []
    alike = lambda n, L: any(len(s) >= 3 and (s in m or m in s and len(m) >= 3) for s in [deal.short(n)] for m in [deal.short(tidy(r['statNm'])) for r in L])
    for (a, home), L in G.items():
        P = [kid.place(float(r['lat']), float(r['lng'])) for r in L]
        x, z = round(statistics.median(p[0] for p in P)), round(statistics.median(p[1] for p in P))
        c = sorted((min(math.hypot(x - d[1], z - d[2]) for d in v), n) for n, v in near.items() if v) if home else []
        n = next((n for d, n in c if d <= NAMED and alike(n, L)), c[0][1] if c and c[0][0] <= NEAR else '') if c and c[0][0] > NEAR / 2 else c[0][1] if c else ''
        n = FIX.get(a, n)
        if n:
            apt[n] = apt.get(n, []) + [(x, z, a, L)]
        else:
            rest.append((x, z, a, L, home))
    known = {deal.short(tidy(r['statNm'])): n for n, v in apt.items() for *_, L in v for r in L}
    for x, z, a, L, home in rest:   # 주소를 옛 번지로만 적은 것: 이미 이은 충전소와 이름이 같으면 그 단지
        n = home and next((known[k] for r in L for k in [deal.short(tidy(r['statNm']))] if len(k) >= 5 and k in known), '')
        if n:
            apt[n].append((x, z, a, L))
        elif kid.inside(x, z):
            nm = collections.Counter(tidy(r['statNm']) for r in L).most_common(1)[0][0]
            old = out.get(a)   # 같은 주소는 한 곳으로
            out[a] = [nm if not old or len(L) > len(old[5]) else old[0], '', x, z, a, L + (old[5] if old else [])]
    for n, v in apt.items():
        big = max(v, key=lambda q: len(q[3]))
        out[n] = [n, n, big[0], big[1], big[2], [r for q in v for r in q[3]]]
    res = []
    for nm, n, x, z, a, L in out.values():
        no = [2 if NOT.search(r['limitDetail'] + r['note'] + r['useTime']) else 1 if r['limitYn'] == 'Y' or r['limitDetail'] else 0 for r in L]
        hours = [re.sub(r'^(?:00:00~24:00|24시간.*|\s*~?\s*|0000~0000|비공용.*)$', '', r['useTime'].strip()) for r in L]
        hour = collections.Counter(hours).most_common(1)[0][0]
        ops = collections.OrderedDict()
        for r in L:
            ops.setdefault(re.sub(r'\(주\)|주식회사|㈜', '', r['busiNm']).strip(), r['busiCall'].strip())
        U = collections.defaultdict(list)
        for r in L:
            U[r['statId'], int(float(r['output'] or 0)), floor(r)].append(r['chgerId'])
        res.append([nm, n, x, z, a, 2 if no.count(2) * 2 >= len(no) else 1 if any(no) else 0, hour, int(sum(r['parkingFree'] == 'Y' for r in L) * 2 > len(L)), [[k, v] for k, v in sorted(ops.items())], [[*k, ' '.join(sorted(v))] for k, v in sorted(U.items())]])
    return sorted(res, key=lambda q: (not q[1], q[0], q[4]))


def tag(s, k):
    m = re.search(f'<{k}>(.*?)</{k}>', s, re.S)
    return m.group(1).strip() if m else ''


def rooms(xml):
    out = []
    for s in re.findall(r'<item>(.*?)</item>', xml, re.S):
        if not (tag(s, 'wgs84Lat') and tag(s, 'hpid')):
            continue
        x, z = kid.place(float(tag(s, 'wgs84Lat')), float(tag(s, 'wgs84Lon')))
        d = math.hypot(x - CENTER[0], z - CENTER[1])
        if d < RANGE:
            tel = tag(s, 'dutyTel3') or tag(s, 'dutyTel1')
            tel = re.sub(r'^(0\d{2})(\d{3,4})(\d{4})$', r'\1-\2-\3', tel)
            nm = SHORT.get(tag(s, 'hpid')) or re.sub(r'^.*(?:의료재단|학원|법인)\s*', '', tag(s, 'dutyName'))
            out.append((d, [tag(s, 'hpid'), nm, tag(s, 'dutyEmclsName'), tel, x, z, re.sub(r',.*', '', tag(s, 'dutyAddr')).replace('경기도 ', '')]))
    return [r for _, r in sorted(out)]


def save(path, k, new, least):
    """갑자기 줄었으면 저장하지 않음(정부 서버가 일부만 준 때일 수 있음)"""
    old = deal.read(path)
    if len(new) < least or len(new) < len(old.get(k, [])) * 0.7:
        print(path, f'{len(old.get(k, []))}곳에서 {len(new)}곳으로 줄어 저장하지 않음')
        return False
    if json.loads(json.dumps(new)) == old.get(k):
        print(path, '그대로', len(new))
        return True
    with open(path, 'w', encoding='utf-8') as f:
        f.write(f'{{"at": "{fee.NOW:%Y%m%d}", "{k}": [\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in new) + '\n]}\n')
    print(path, '저장', len(new))
    return True


def main():
    ok = 0
    try:
        near = deal.read('okjeong/near.json')
        got = get('B552584/EvCharger/getChargerInfo', json.loads, pageNo=1, numOfRows=9999, zcode='41', zscode='41630', dataType='JSON')
        rows = (got.get('items') or {}).get('item') or []
        if int(got.get('totalCount') or 0) > len(rows):
            raise fee.ApiError(f"충전기 {got.get('totalCount')}대 가운데 {len(rows)}대만 받음")
        S = stations(rows, near)
        print('충전기', len(rows), '아파트', sum(1 for r in S if r[1]), '단지', '그 밖', sum(1 for r in S if not r[1]))
        ok += save(EV, 's', S, 50)
    except (fee.ApiError, KeyError, TypeError) as e:
        print('충전기는 지난 값 유지', type(e).__name__, e)
    try:
        ok += save(ER, 'h', get('B552657/ErmctInfoInqireService/getEgytListInfoInqire', rooms, Q0='경기도', numOfRows=300, pageNo=1), 4)
    except fee.ApiError as e:
        print('응급실은 지난 값 유지', e)
    return 0 if ok == 2 else PART if ok else MISS


if __name__ == '__main__':
    sys.exit(main())
