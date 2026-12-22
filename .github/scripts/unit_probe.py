import json, sys
sys.argv = ['x']
import fee
from collections import Counter
want = json.load(open('.github/scripts/fee_map.json', encoding='utf-8'))
def body(**q):
    return fee.call('BldRgstHubService', 'getBrExposPubuseAreaInfo', **q)
try:
    if not fee.reachable(): print('정부 서버에 연결 안 됨')
    else:
        for code in ('A10027239', 'A10025819'):
            i = fee.item(fee.call('AptBasisInfoServiceV6', 'getAphusBassInfoV6', kaptCode=code))
            print('BASE', code, {k: v for k, v in i.items() if k in ('bjdCode', 'kaptAddr', 'kaptdaCnt', 'hoCnt', 'privArea') or 'area' in k.lower()})
            b = i.get('bjdCode') or ''
            import re
            m = re.search(r'[동리]\s+(산\s*)?(\d+)(?:-(\d+))?', i.get('kaptAddr') or '')
            print('LOT', m and m.groups())
            for n in (100, 1000):
                r = body(sigunguCd=b[:5], bjdongCd=b[5:], platGbCd='0', bun=m.group(2).zfill(4), ji=(m.group(3) or '0').zfill(4), numOfRows=n, pageNo=1)
                its = fee.items(r); print('N', n, 'got', len(its), 'total', r.get('totalCount'))
            for x in its[:24]:
                print('ROW', {k: x.get(k) for k in ('dongNm', 'hoNm', 'flrNoNm', 'exposPubuseGbCdNm', 'mainAtchGbCdNm', 'mainPurpsCdNm', 'etcPurps', 'area')})
except BaseException as e:
    print('ERR', type(e).__name__, e)
print('끝')
