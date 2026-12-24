import os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pop
def allp(op, ym):
    r = []
    for p in (1, 2, 3):
        it = pop.fetch(op, pop.DONG['덕정동'], ym, p); r += it
        if len(it) < 100: break
    return [x for x in r if x.get('dongNm') == '회천1동' and str(x.get('tong') or '') in '1 2 5 7 8'.split()]
yms = ['202210', '202304', '202310', '202404', '202410', '202504', '202510', '202604', '202611']
with ThreadPoolExecutor(5) as ex:
    A = ex.submit(allp, pop.AGE, '202611'); H = list(ex.map(lambda y: allp(pop.HH, y), yms))
S = {}
for y, r in zip(yms, H):
    for x in r: S.setdefault((int(x['tong']), int(x['ban'] or 0)), {})[y] = f"{x['hhCnt']}/{x['totNmprCnt']}"
for k in sorted(S): print('R', *k, *[S[k].get(y, '-') for y in yms])
for x in A.result(): print('A', x['tong'], x['ban'], *pop.bands(x))
