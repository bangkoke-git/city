"""시험용(나중에 지움): 항목별 관리비"""
import json, sys, concurrent.futures as cf, time
import fee
from fee import call, item, num, ApiError
want = json.load(open('.github/scripts/fee_map.json', encoding='utf-8')); cur = json.load(open('okjeong/fee.json', encoding='utf-8'))
G = [(g[0], o) for g in (fee.COMMON, fee.INDIV, fee.RESERVE) for o in g[1]]; END = time.time() + 14 * 60
if not fee.reachable(): print('연결 안 됨'); sys.exit(0)
def one(k):
    v = cur.get(k)
    if not v or time.time() > END: return k, None
    out = {}
    for s, o in G:
        it = {}
        for n in range(3):
            try: it = item(call(s, o, kaptCode=want[k][0], searchDate=v['ym']))
            except ApiError as e: it = {'err': str(e)}
            if it.get('kaptCode'): break
        out[o[7:-2]] = {a: num(b) for a, b in it.items() if a not in ('kaptCode', 'kaptName', 'searchDate') and num(b)} if 'err' not in it else it['err']
    return k, out
with cf.ThreadPoolExecutor(2) as ex:
    for k, o in ex.map(one, list(want)[int(sys.argv[1])::2]): print('ITEM', json.dumps([k, (cur.get(k) or {}).get('ym'), o], ensure_ascii=False), flush=True)
