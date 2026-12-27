#!/usr/bin/env python3
# 잠깐 쓰는 조사(PR 전에 지움): 건폐율이 빠진 단지만 다시
import sys
import fee
if not fee.reachable():
    sys.exit('이 컴퓨터는 정부 서버에 연결 안 됨')
import info
for c in ['A48270102', 'A48270103', 'A48270303', 'A48270410', 'A48270504', 'A48270606', 'A48270703', 'A48270804', 'A48270805', 'A48270807', 'A48270808', 'A48271005', 'A48271106', 'A48271203', 'A48271912', 'A48272101', 'A48272103', 'A48272104', 'A48272105', 'A48272106', 'A48272107', 'A48272201', 'A48272301', 'A48272302', 'A48272303', 'A48272508', 'A48272604', 'A48272707', 'A48272809', 'A48272905', 'A48273103', 'A48273302', 'A48273410', 'A48273713']:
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
