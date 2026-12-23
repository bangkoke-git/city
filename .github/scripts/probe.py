import json,re,sys
sys.path.insert(0,'.github/scripts'); import fee
from concurrent.futures import ThreadPoolExecutor
W=json.load(open('.github/scripts/fee_map.json',encoding='utf-8')); C=sorted({w[0] for w in W.values()})
if not fee.reachable(): raise SystemExit('unreachable')
def one(c):
    o={}
    for op in ('getAphusBassInfoV6','getAphusDtlInfoV6'):
        try: o.update({a:b for a,b in fee.item(fee.call('AptBasisInfoServiceV6',op,kaptCode=c)).items() if not re.search('Tel|Fax',a)})
        except Exception as e: o['err']=str(e)
    return o
with ThreadPoolExecutor(3) as ex:
    for o in ex.map(one,C): print('@@',json.dumps(o,ensure_ascii=False),flush=True)
