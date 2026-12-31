#!/usr/bin/env python3
"""동마다 몇 층, 몇 세대(2026-12-31 사용자 "101동은 25층, 98세대") → okjeong/bld.json {at 받은 날, names {이름표: {동: [층, 세대수(0 = 안 적음)]}}}
자료: 국토교통부 건축물대장 표제부(공공데이터포털). 땅 번호는 K-apt 주소와 deal_map.json. 새 단지는 할 일 없음
- 지도에 있는 동(near.json)만. 같은 동이 두 번 나오고 숫자가 다르면(여러 단지가 한 땅에 있는 곳) 안 적음
- 세대수는 동을 모두 더한 값이 단지 세대수(fee.json·info.json)와 같을 때만 적음: 화면의 숫자끼리 어긋나지 않게. 층수는 그대로 적음
- 못 받은 단지는 지난 값
기록(로그)은 누구나 볼 수 있으니 주소·인증키를 절대 찍지 말 것."""
import concurrent.futures as cf, json, os, re, sys

import deal, dong, fee, info
from steady import MISS, PART, report

OUT = 'okjeong/bld.json'
CODE = {'옥정동': '11400'}


def title(lot):
    bd, no = lot
    bun, _, ji = no.partition('-')
    rows, page = [], 1
    while True:
        b = fee.call('BldRgstHubService', 'getBrTitleInfo', sigunguCd=fee.SIGUNGU, bjdongCd=bd, platGbCd='0', bun=bun.zfill(4), ji=(ji or '0').zfill(4), numOfRows=100, pageNo=page)
        got = fee.items(b)
        rows += got
        if not got or len(rows) >= int(fee.num(b.get('totalCount'))):
            return rows
        page += 1


def main():
    if not fee.reachable():
        print('정부 서버에 연결 안 됨 → 이번에는 건너뜀')
        return MISS
    old, near, F, I = deal.read(OUT).get('names', {}), deal.read('okjeong/near.json'), deal.read(fee.OUT), deal.read('okjeong/info.json').get('names', {})
    here = lambda f: json.load(open(os.path.join(fee.HERE, f), encoding='utf-8'))
    codes, more = {k: v[0] for k, v in here('fee_map.json').items()}, here('deal_map.json')
    key = lambda t: re.sub(r'\s+', '', t)
    near = {key(k): {str(d[0]) for d in v} for k, v in near.items()}
    dcode = {}

    def lots(n):
        L = set()
        if n in codes:
            w = info.where(codes[n], fee.item(fee.call('AptBasisInfoServiceV6', 'getAphusBassInfoV6', kaptCode=codes[n])))
            L |= {(w[0], x) for x in w[1:]}
            dcode[n] = w[0]
        if n in info.BOOK:
            L |= {(info.BOOK[n][0], x) for x in info.BOOK[n][1:]}
        return L

    def one(n):
        L = lots(n)
        for k in more.get(n, []):
            u, _, no = k.partition(' ')
            c = dcode.get(n) or CODE.get(u)
            if c and re.fullmatch(r'\d+(-\d+)?', no):
                L.add((c, no))
        return n, [r for x in sorted(L) for r in title(x)]

    names, new, bad = [n for n in {**codes, **more, **info.BOOK} if key(n) in near], {}, []
    with cf.ThreadPoolExecutor(3) as ex:
        for n, j in {n: ex.submit(one, n) for n in names}.items():
            try:
                rows = j.result()[1]
            except fee.ApiError as e:
                print(n, '못 받음(지난 값)', e)
                bad.append(n)
                if n in old:
                    new[n] = old[n]
                continue
            seen = {}
            for r in rows:
                d = dong.label(r.get('dongNm')) or dong.label(r.get('bldNm'))
                v = (int(fee.num(r.get('grndFlrCnt'))), int(fee.num(r.get('hhldCnt'))))
                if d in near[key(n)] and v[0] and v[1]:
                    seen.setdefault(d, set()).add(v)
            one_v = {d: list(next(iter(v))) for d, v in seen.items() if len(v) == 1}
            hh = {int(x) for x in ((F.get(n) or {}).get('hh'), (I.get(n) or {}).get('n')) if x}
            s = sum(v[1] for v in one_v.values())
            same = len(one_v) == len(near[key(n)]) and s in hh
            print(n, '동', len(one_v), '/', len(near[key(n)]), '합', s, '단지', sorted(hh), '' if same else '★ 세대수는 안 적음', '두 값', sorted(d for d, v in seen.items() if len(v) > 1))
            if one_v:
                new[n] = {d: [v[0], v[1] if same else 0] for d, v in sorted(one_v.items(), key=lambda e: int(e[0]))}
    report(bad)
    if len(bad) > len(names) / 2:
        return MISS
    if new != old:
        with open(OUT, 'w', encoding='utf-8') as f:
            f.write('{"at": "%s", "names": {\n' % fee.NOW.strftime('%Y%m%d') + ',\n'.join(f' {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False, separators=(",", ":"))}' for k, v in new.items()) + '\n}}\n')
    return PART if bad else 0   # 못 받은 단지가 있으면 새 컴퓨터에서 한 번 더(steady.py)


if __name__ == '__main__':
    sys.exit(main())
