import collections, os, re, sys, urllib.parse, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fee
if not fee.reachable(): sys.exit('연결 안 됨')
key = os.environ['DATA_GO_KR_KEY'].strip(); key = key if '%' in key else urllib.parse.quote(key, safe='')
def ask(svc, ym, extra=''):
    for n in range(5):
        try: return fee.get(f'/1613000/{svc}/get{svc}?serviceKey={key}&LAWD_CD=41630&DEAL_YMD={ym}&numOfRows=1000&pageNo=1{extra}')
        except Exception as e: print(type(e).__name__); time.sleep(4)
    return 0, ''
safe = lambda t: t.replace(key, '***')
for svc in ('RTMSDataSvcAptTrade', 'RTMSDataSvcAptTradeDev', 'RTMSDataSvcAptRent', 'RTMSDataSvcRHTrade', 'RTMSDataSvcSilvTrade'):
    st, t = ask(svc, '202611'); print(svc, st, len(t), safe(t[:900])); st, t = ask(svc, '202611', '&_type=json'); print(' json', st, safe(t[:300]))
C = collections.defaultdict(collections.Counter); ar = collections.defaultdict(set)
for svc in ('RTMSDataSvcAptTrade', 'RTMSDataSvcAptRent'):
    for y in (2025, 2026):
        for m in range(1, 13):
            st, t = ask(svc, f'{y}{m:02d}'); its = re.findall(r'<item>(.*?)</item>', t, re.S)
            tot = re.search(r'<totalCount>(\d+)', t); print(svc, y, m, st, len(its), tot and tot.group(1))
            for i in its:
                d = dict(re.findall(r'<(\w+)>([^<]*)</\1>', i)); k = (d.get('umdNm', '').strip(), d.get('jibun', '').strip(), d.get('aptNm', '').strip())
                C[k][svc[14:]] += 1; ar[k].add(int(float(d.get('excluUseAr') or 0)))
                if (d.get('cdealType') or '').strip(): C[k]['취소'] += 1
for k in sorted(C): print('APT', k, dict(C[k]), sorted(ar[k]))
