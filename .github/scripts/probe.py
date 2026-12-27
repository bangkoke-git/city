#!/usr/bin/env python3
# 잠깐 쓰는 조사(PR 전에 지움): 단지마다 분양인지 임대인지. 주소·인증키는 찍지 않음
import concurrent.futures as cf
import json
import os
import fee
if not fee.reachable():
    print('이 컴퓨터는 정부 서버에 연결 안 됨')
else:
    M = json.load(open(os.path.join(fee.HERE, 'fee_map.json'), encoding='utf-8'))

    def one(c):
        try:
            b = fee.item(fee.call('AptBasisInfoServiceV6', 'getAphusBassInfoV6', kaptCode=c))
            return [b.get('codeSaleNm'), b.get('codeAptNm'), b.get('hoCnt')]
        except Exception as e:
            return ['못 받음', type(e).__name__]
    with cf.ThreadPoolExecutor(3) as ex:
        R = dict(zip(M, ex.map(lambda v: one(v[0]), M.values())))
    print('SALE', json.dumps(R, ensure_ascii=False))
