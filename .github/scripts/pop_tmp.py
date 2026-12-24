import os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pop
yms = ['202411', '202505', '202511', '202605', '202611']
def one(a):
    cd, ym = a; r = []; p = 1
    while True:
        it = pop.fetch(pop.HH, cd, ym, p); r += it
        if len(it) < 100: return ym, r
        p += 1
S = {}
with ThreadPoolExecutor(6) as ex:
    for ym, r in ex.map(one, [(c, y) for c in pop.DONG.values() for y in yms]):
        for x in r:
            if str(x.get('tong') or '').isdigit() and str(x.get('ban') or '').isdigit(): S.setdefault((x['stdgNm'] + ' ' + x['dongNm'], int(x['tong']), int(x['ban'])), {})[ym] = (x['hhCnt'], x['totNmprCnt'])
for k in sorted(S): print('R', '|'.join(map(str, k)), *['/'.join(map(str, S[k].get(y, (0, 0)))) for y in yms])
