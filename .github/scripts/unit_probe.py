import json, sys
sys.argv = ['x']
import fee
if not fee.reachable(): print('정부 서버에 연결 안 됨')
else:
    q = dict(sigunguCd='41630', bjdongCd='11400', platGbCd='0', bun='0869', ji='0000', numOfRows=100, pageNo=1)
    for d in ('301동', '306동'): print('D', d, fee.call('BldRgstHubService', 'getBrExposPubuseAreaInfo', **q, dongNm=d).get('totalCount'))
    v = {'hh': 1086}; U = {}
    try: fee.types('A10023212', v)
    except Exception as e: print('ERR', type(e).__name__, e)
    print('TY', json.dumps(v), sum(a * n for a, _, n in v.get('ty', [])))
    for d in ('301동', '306동'): fee.read_lot(U, '869', '4163011400', d)
    print('U', len(U), sum(1 for u in U.values() if u['home']))
    print('L', sorted({(k[1], k[2][-2:], *u['own'].values()) for k, u in U.items()}))
print('끝')
