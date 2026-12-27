#!/usr/bin/env python3
# 잠깐 쓰는 조사(PR 전에 지움): 단지마다 분양인지 임대인지. 주소·인증키는 찍지 않음
import concurrent.futures as cf
import json
import os
import fee
if not fee.reachable():
    print('이 컴퓨터는 정부 서버에 연결 안 됨')
else:
    M = {k: v for k, v in json.load(open(os.path.join(fee.HERE, 'fee_map.json'), encoding='utf-8')).items() if v[0] in ['A10025844', 'A10023265', 'A10023541', 'A48208003', 'A48272301', 'A48272302', 'A48272303', 'A10024838', 'A10023262', 'A48203002', 'A48272201', 'A48272508', 'A48272604', 'A48272707', 'A48272809', 'A48272905', 'A48211006', 'A48273103', 'A48205011', 'A48270504', 'A48270103', 'A48270102']}

    def one(c):
        try:
            b = fee.item(fee.call('AptBasisInfoServiceV6', 'getAphusBassInfoV6', kaptCode=c))
            return [b.get('codeSaleNm'), b.get('codeAptNm'), b.get('hoCnt')]
        except Exception as e:
            return ['못 받음', type(e).__name__]
    with cf.ThreadPoolExecutor(3) as ex:
        R = dict(zip(M, ex.map(lambda v: one(v[0]), M.values())))
    print('SALE', json.dumps(R, ensure_ascii=False))
