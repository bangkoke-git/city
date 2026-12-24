import datetime, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pop
page = 1; n = 0
while True:
    it = pop.fetch(pop.HH, pop.DONG['덕정동'], '202611', page)
    if page == 1 and it: print('칸', sorted(k for k in it[0]))
    for x in it:
        print('R', x.get('dongNm'), x.get('tong'), x.get('ban'), x.get('hhCnt'), x.get('totNmprCnt')); n += 1
    if len(it) < 100: break
    page += 1
print('줄', n)
