import json, sys
sys.argv = ['x']
import fee
if not fee.reachable(): print('정부 서버에 연결 안 됨')
else:
    for c, hh in (('A10023212', 1086), ('A10020228', 307), ('A10025819', 526), ('A10022517', 200)):
        v = {'hh': hh}
        try: fee.types(c, v)
        except Exception as e: print('ERR', type(e).__name__, e)
        print('TY', c, json.dumps(v), flush=True)
print('끝')
