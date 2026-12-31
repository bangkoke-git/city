import collections, json, sys
import fee, deal
from concurrent.futures import ThreadPoolExecutor as T
def main():
    if not fee.reachable():
        print('연결 안 됨'); return
    yms=list(deal.months())
    for svc in ('RTMSDataSvcAptRent','RTMSDataSvcRHRent'):
        try:
            with T(3) as ex: got=[r for L in ex.map(lambda y: deal.fetch(svc,y), yms[:24]) for r in L]
        except Exception as e: print(svc,'실패',e); continue
        print(svc,len(got),'키',sorted(got[0]) if got else '')
        c=collections.Counter(deal.text(r,'contractType') or '빈칸' for r in got); print(c)
        g=[r for r in got if deal.text(r,'contractType')=='갱신']
        def f(k): return sum(deal.text(r,k) not in ('','0') for r in g)
        print('갱신',len(g),{k:f(k) for k in ('preDeposit','preMonthlyRent','useRRRight','contractTerm')})
        print('갱신 요구권',collections.Counter(deal.text(r,'useRRRight') or '빈칸' for r in g))
        by=collections.Counter(deal.text(r,'dealYear')+deal.text(r,'dealMonth').zfill(2) for r in g if deal.text(r,'preDeposit') not in('','0')); print('달마다 채워진 갱신',sorted(by.items()))
        for r in g[:6]: print({k:deal.text(r,k) for k in ('aptNm','excluUseAr','deposit','monthlyRent','preDeposit','preMonthlyRent','useRRRight','contractTerm','dealYear','dealMonth')})
    for svc in ('RTMSDataSvcOffiTrade','RTMSDataSvcOffiRent'):
        try:
            with T(3) as ex: got=[r for L in ex.map(lambda y: deal.fetch(svc,y), yms) for r in L]
        except Exception as e: print(svc,'실패',e); continue
        print(svc,len(got),'키',sorted(got[0]) if got else '')
        c=collections.Counter((deal.text(r,'umdNm'),deal.text(r,'jibun'),deal.text(r,'offiNm'),deal.text(r,'buildYear')) for r in got)
        for k,n in c.most_common(80):
            L=[r for r in got if (deal.text(r,'umdNm'),deal.text(r,'jibun'),deal.text(r,'offiNm'),deal.text(r,'buildYear'))==k]
            print(n,k,sorted({deal.text(r,'excluUseAr') for r in L})[:14])
        for r in got[:3]: print({k:v for k,v in r.items() if k not in ('estateAgentSggNm',)})
try: main()
except BaseException as e: print('멈춤',type(e).__name__,e)
