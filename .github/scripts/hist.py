#!/usr/bin/env python3
"""입주 때부터의 가격(2026-12-31 사용자) → okjeong/old/<바로가기 짧은 이름>.json. 단지 창 '시세' 칸 그래프의 3년·5년·전체가 그 단지 것만 받음
자료·열쇠·단지 잇기는 deal.py와 같음(최근 24달은 deal_all.json이 맡음). 매매 2006년, 전월세 2011년부터. 새 단지는 할 일 없음: 처음 보는 단지가 있으면 모든 달을, 아니면 최근 달만 다시 받음
{f 이 파일에 든 첫 달, a [[전용면적, 매매, 전세, 월세, 최고가], …]}: 매매·전세·월세 [[달, 가운데 값, 건수], …] 옛날부터
- 가운데 값은 시세 칸 그래프와 같은 기준: 직거래·갱신·취소를 빼고, 매매의 1~3층도 뺌(층이 낮은 단지는 안 뺌)
- 월세의 값 = 월세 + 보증금 x WAGE(보증금 1,000만 원을 한 달 4만 원으로 침). 화면이 고른 보증금만큼 도로 빼서 '같은 보증금일 때의 월세'로 보임
- 최고가 [만 원, 계약일, 층, 그때까지 거래 수]: 이 파일에 든 달에서 직거래가 아닌 매매의 가장 비싼 값(신고가 판단에 씀, deal.py)
달 묶음은 최근 HOLD달은 안 적음(늦게 신고되거나 취소되는 거래가 있음)
기록(로그)은 누구나 볼 수 있으니 주소·인증키를 절대 찍지 말 것."""
import collections, concurrent.futures as cf, json, os, re, statistics, sys

import deal, fee
from steady import MISS

OUT, WAGE, HOLD, AGAIN = 'okjeong/old', 0.004, 20, 28
FIRST = {'RTMSDataSvcAptTradeDev': 200601, 'RTMSDataSvcAptRent': 201101, 'RTMSDataSvcRHTrade2': 200601, 'RTMSDataSvcRHRent': 201101}


def ids():
    """{지도 이름표: 바로가기 짧은 이름}"""
    s = open('okjeong/index.html', encoding='utf-8').read()
    m = re.search(r'\[\["[^"\]]+","[a-z0-9-]+",-?\d+,-?\d+,\d+', s)
    return {a[0]: a[1] for a in json.JSONDecoder().raw_decode(s, m.start())[0]}


def back(k):
    q = fee.NOW.year * 12 + fee.NOW.month - 1 - k
    return q // 12 * 100 + q % 12 + 1


def main():
    if not fee.reachable():
        print('정부 서버에 연결 안 됨 → 이번에는 건너뜀')
        return MISS
    (want, _), sid = deal.lots(), ids()
    file = lambda n: f'{OUT}/{sid[n]}.json'
    want = {n: k for n, k in want.items() if n in sid}
    old = {n: deal.read(file(n)) for n in want}
    full = '--full' in sys.argv or any(not o for o in old.values())
    start, end = 0 if full else back(AGAIN), back(HOLD)
    yms = [y * 100 + m for y in range(2006, fee.NOW.year + 1) for m in range(1, 13) if start <= y * 100 + m <= end]
    jobs = [(s, ym) for s, f in FIRST.items() for ym in yms if ym >= f]
    print('모든 달' if full else '최근 달만', len(jobs), '번')
    find, by = deal.finder(want), collections.defaultdict(lambda: ([], []))
    with cf.ThreadPoolExecutor(3) as ex:
        for (s, ym), got in zip(jobs, ex.map(lambda j: deal.fetch(j[0], str(j[1])), jobs)):
            if ym % 100 == 12:
                print(s, ym, len(got), flush=True)
            for r in got:
                n = find(r)
                if n:
                    by[n][s.endswith('Rent')].append(r)
    D, ty = deal.read(deal.OUT), {k: v.get('ty') or [] for k, v in deal.read(fee.OUT).items()}
    os.makedirs(OUT, exist_ok=True)
    count = 0
    for n in want:
        sale, rent = by[n]
        sale = deal.once(sale)
        rs = list(deal.rows(sale, deal.once(rent) if sale else rent))
        base = [[a] for a in sorted({t[0] for t in ty.get(n, [])} | {t[0] for t in D.get('names', {}).get(n, [])})]
        B, to = deal.sizes(n, {r[0] for r in rs}, base)
        flat = len(D.get('rank', {}).get(n, [])) > 3
        V, top = collections.defaultdict(list), {}
        for a, kind, d, row in sorted(rs, key=lambda x: x[2]):
            if kind == 0 and not row[3]:
                t = top.setdefault(to[a], [0, 0, 0, 0])
                t[3] += 1
                if row[0] > t[0]:
                    t[:3] = row[:3]
            if row[3 if kind != 2 else 4] or kind == 0 and not flat and row[2] <= deal.LOWF:
                continue
            V[to[a], kind, d // 100].append(row[0] if kind < 2 else row[1] + row[0] * WAGE)
        prev = {a[0]: a for a in (old[n].get('a') or [])} if not full else {}
        A = []
        for b in sorted({round(b, 2) for b in B} | set(prev)):
            keep = prev.get(b, [b, [], [], [], 0])
            line = [b]
            for k in range(3):
                new = [[ym, round(statistics.median(v), 1 if k == 2 else 0), len(v)] for (a, q, ym), v in sorted(V.items()) if round(a, 2) == b and q == k]
                line.append([p for p in keep[k + 1] if p[0] < start] + [[ym, int(v) if v == int(v) else v, c] for ym, v, c in new])
            t = next((v for a, v in top.items() if round(a, 2) == b), 0)
            k = keep[4]
            line.append([*max(t or k, k or t)[:3], k[3] if k and not full else t[3]] if t or k else 0)
            if any(line[1:4]) or line[4]:
                A.append(line)
        new = {'f': min((p[0] for a in A for q in a[1:4] for p in q), default=0), 'a': A}
        if new != old[n]:
            count += 1
            with open(file(n), 'w', encoding='utf-8') as f:
                f.write(json.dumps(new, ensure_ascii=False, separators=(',', ':')) + '\n')
    print('바뀜', count, '단지 /', len(want))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except fee.ApiError as e:
        print('받다가 멈춤(지난 값 유지)', e)
        sys.exit(MISS)
