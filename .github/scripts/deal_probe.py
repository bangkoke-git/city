import concurrent.futures as cf, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fee
if not fee.reachable(): sys.exit('연결 안 됨')
M = json.load(open('.github/scripts/fee_map.json'))
def one(kv):
    try: i = fee.item(fee.call('AptBasisInfoServiceV6', 'getAphusBassInfoV6', kaptCode=kv[1][0])); return kv[0], i.get('kaptAddr'), i.get('kaptName'), i.get('kaptUsedate')
    except Exception as e: return kv[0], str(e)
with cf.ThreadPoolExecutor(2) as ex:
    for r in ex.map(one, M.items()): print('ADDR', *r, sep=' | ')
for svc, ym in (('RTMSDataSvcAptTrade', '202612'), ('RTMSDataSvcAptRent', '202612'), ('RTMSDataSvcAptTradeDev', '202612'), ('RTMSDataSvcRHTrade', '202612'), ('RTMSDataSvcRHRent', '202612')):
    try: b = fee.call(svc, 'get' + svc, LAWD_CD='41630', DEAL_YMD=ym, numOfRows=300, pageNo=1); L = fee.items(b); print('ITEM', svc, b.get('totalCount'), json.dumps(L[:2], ensure_ascii=False)); print('GBN', {str(x.get('dealingGbn')) for x in L}, {str(x.get('cdealType')) for x in L}, {str(x.get('contractType')) for x in L})
    except Exception as e: print('ITEM', svc, e)
