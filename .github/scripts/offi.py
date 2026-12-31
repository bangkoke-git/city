#!/usr/bin/env python3
"""오피스텔 실거래가 → okjeong/offi.json (2026-12-31 사용자 "①과 ② 모두"). offi.yml이 날마다. 지도는 sims/flr/block.html(건물 창의 '오피스텔 시세').
자료: 국토교통부 오피스텔 매매(15126464)·전월세(15126475), 최근 24달을 모두 다시 받음. 취소된 거래는 뺌.
자리: 신고에는 땅 번호만 있음 → 소상공인 상가 자료(kid.stores와 같은 것)의 땅 번호로 자리·길 주소·건물 이름을 찾음. 새 오피스텔도 할 일 없음(건물에 가게가 하나라도 있으면 이어짐). 못 찾은 곳은 기록의 '자리 모름' 줄.
단지로 지도에 있는 곳(deal_map.json의 어반888 등)은 deal.py가 단지 창에 넣으므로 뺌.
offi.json {at, from 첫 달, b [[이름, 길 주소, x, z, 지은 해, [[전용, 매매, 전세, 월세], …]], …]} 거래 줄 모양은 deal.py와 같음(새것부터)"""
import collections, concurrent.futures as cf, json, os, re, sys

import deal, fee, kid
from steady import MISS

OUT = 'okjeong/offi.json'


def main():
    if not fee.reachable():
        print('정부 서버 연결 안 됨'); return MISS
    yms = list(deal.months()); jobs = [(s, ym) for s in ('RTMSDataSvcOffiTrade', 'RTMSDataSvcOffiRent') for ym in yms]
    with cf.ThreadPoolExecutor(3) as ex:
        got = list(zip(jobs, ex.map(lambda j: deal.fetch(*j), jobs)))
    kid.stores(); at = collections.defaultdict(list)
    for i in kid.LIFE:
        n = f"{i.get('ldongNm') or ''} {i.get('lnoMnno') or ''}" + (f"-{i['lnoSlno']}" if str(i.get('lnoSlno') or '0').strip() not in ('', '0') else '')
        at[n].append(i)
    with open(os.path.join(fee.HERE, 'deal_map.json'), encoding='utf-8') as f:
        have = {k for v in json.load(f).values() for k in v}
    by = collections.defaultdict(lambda: ([], []))
    for (s, _), R in got:
        for r in R:
            lot = deal.keys(r)[0]
            if lot not in have:
                by[lot][s.endswith('Rent')].append(r)
    out = []
    for lot, (S, R) in sorted(by.items()):
        S, R = deal.once(S), deal.once(R); name = next((n for r in S + R if (n := re.sub(r'\s+', ' ', deal.text(r, 'offiNm'))) and not re.search(r'^\(|건축물|^\d+동$', n)), '')
        if lot not in at:
            print('자리 모름', lot, name, len(S), len(R)); continue
        I = at[lot]; x, z = kid.place(*(sorted(float(i[k]) for i in I)[len(I) // 2] for k in ('lat', 'lon')))
        if not kid.inside(x, z):
            continue
        road = collections.Counter(kid.way(i.get('rdnmAdr')) for i in I).most_common(1)[0][0]
        rs = sorted(deal.rows(S, R), key=lambda q: -q[2])
        if not rs:
            continue
        base, to = deal.sizes(name, {q[0] for q in rs}, []); t = {b: [[], [], []] for b in base}
        for a, kind, _, row in rs:
            t[to[a]][kind].append(row)
        born = next((int(v) for r in S + R if (v := deal.text(r, 'buildYear')).isdigit()), 0)
        name = re.sub(r'^\S+동\s+(?=\S)', '', re.sub(r'\s*오피스텔$', '', name))
        out.append([name, road, x, z, born, [[int(b * 100 + 1e-6) / 100, *v] for b, v in t.items()]]); print('오피스텔', lot, name, road, (x, z), len(S), len(R))
    old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {'b': []}; n = lambda B: sum(len(v) for b in B for t in b[5] for v in t[1:])
    if n(out) < max(1, n(old['b']) * .6):
        print('갑자기 줄어 저장하지 않음', n(old['b']), n(out)); return MISS
    if json.loads(json.dumps(out)) != old['b'] or old.get('from') != yms[-1]:
        json.dump({'at': f'{fee.NOW:%Y%m%d}', 'from': yms[-1], 'b': out}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print('저장', len(out), '건물', n(out), '건')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (fee.ApiError, kid.No) as e:
        print('받다가 멈춤(지난 값 유지)', e); sys.exit(MISS)
