import json, sys
from collections import Counter
sys.argv = ['x']
import fee
if not fee.reachable(): print('정부 서버에 연결 안 됨')
else:
    q = dict(sigunguCd='41630', bjdongCd='11400', platGbCd='0', bun='0869', ji='0000', numOfRows=100)
    R = []
    for n in range(1, 57):
        try: r = fee.call('BldRgstHubService', 'getBrExposPubuseAreaInfo', pageNo=n, **q); R += fee.items(r)
        except Exception as e: print('ERR', n, e)
    print('N', len(R), r.get('totalCount'), 'uniq', len({json.dumps(x, sort_keys=True) for x in R}), 'uniq-rnum', len({json.dumps({k: v for k, v in x.items() if k != 'rnum'}, sort_keys=True) for x in R}))
    print('OWN', Counter(x.get('dongNm') for x in R if x.get('exposPubuseGbCdNm') == '전유'))
    print('MGM', len({(x.get('mgmBldrgstPk')) for x in R}), Counter(Counter((x.get('dongNm'), x.get('hoNm'), x.get('flrNoNm')) for x in R if x.get('exposPubuseGbCdNm') == '전유').values()))
    for x in [x for x in R if x.get('dongNm', '').startswith('301')][:14]: print('ROW', {k: x.get(k) for k in ('mgmBldrgstPk', 'dongNm', 'hoNm', 'flrNoNm', 'exposPubuseGbCdNm', 'etcPurps', 'area')})
    for d in ('303동', '304동', '308동'):
        r = fee.call('BldRgstHubService', 'getBrExposPubuseAreaInfo', pageNo=1, **{**q, 'dongNm': d}); print('D', d, r.get('totalCount'))
print('끝')
