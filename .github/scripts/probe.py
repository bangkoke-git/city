#!/usr/bin/env python3
# 잠깐 쓰는 조사(PR 전에 지움): 건폐율이 빠진 단지만 다시
import sys
import fee
if not fee.reachable():
    sys.exit('이 컴퓨터는 정부 서버에 연결 안 됨')
import info
for c in ['A10027239', 'A10020747', 'A10026014', 'A10022544', 'A10022545', 'A10022654', 'A10022517', 'A10023378', 'A10023477', 'A10022798', 'A10019902', 'A10022911', 'A10023483', 'A10023240', 'A10023008', 'A10019917', 'A10022547', 'A10023380', 'A10019939', 'A10023328', 'A10022729', 'A10019866', 'A10022665', 'A10022901', 'A48205005', 'A48217002', 'A48217001', 'A48205007', 'A48205009', 'A48205008', 'A48079902', 'A48079903', 'A10020564', 'A48273901', 'A10024647', 'A48202002', 'A10023675', 'A10023674', 'A48211001']:
    try:
        w = info.where(c, fee.item(fee.call('AptBasisInfoServiceV6', 'getAphusBassInfoV6', kaptCode=c)))
        r = info.book(*w)
        print('건축물대장', c, r, '' if 'bc' in r else w, flush=True)
        if 'bc' not in r:
            for op in ('getBrRecapTitleInfo', 'getBrTitleInfo'):
                for lot in w[1:]:
                    bun, _, ji = lot.partition('-')
                    T = fee.items(fee.call('BldRgstHubService', op, sigunguCd=fee.SIGUNGU, bjdongCd=w[0], platGbCd='0', bun=bun.zfill(4), ji=(ji or '0').zfill(4), numOfRows=100, pageNo=1))
                    print('  원본', op, lot, len(T), [{k: t.get(k) for k in ('bldNm', 'platArea', 'archArea', 'bcRat', 'hhldCnt', 'useAprDay')} for t in T[:3]])
    except Exception as e:
        print('건축물대장', c, '못 받음', e, flush=True)
