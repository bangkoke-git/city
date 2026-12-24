import os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pop
yms = ['202411', '202511', '202605', '202611']
def one(a):
    cd, ym = a; r = []; p = 1
    while True:
        for n in range(5):
            try: it = pop.fetch(pop.HH, cd, ym, p); break
            except ConnectionError as e: it = None
        if it is None: print('빠짐', cd, ym); return ym, r
        r += it
        if len(it) < 100: return ym, r
        p += 1
S = {}
with ThreadPoolExecutor(3) as ex:
    for ym, r in ex.map(one, [(c, y) for c in list(pop.DONG.values())[int(os.environ['N']) - 1::6] for y in yms]):
        for x in r:
            if str(x.get('tong') or '').isdigit() and str(x.get('ban') or '').isdigit(): S.setdefault((x['stdgNm'] + ' ' + x['dongNm'], int(x['tong']), int(x['ban'])), {})[ym] = (x['hhCnt'], x['totNmprCnt'])
for k in sorted(S): print('R', '|'.join(map(str, k)), *['/'.join(map(str, S[k].get(y, (0, 0)))) for y in yms])
