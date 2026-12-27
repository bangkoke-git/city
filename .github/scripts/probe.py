#!/usr/bin/env python3
# 잠깐 쓰는 조사(PR 전에 지움): 땅 번호를 고친 세 단지
import fee
import info
if not fee.reachable():
    print('이 컴퓨터는 정부 서버에 연결 안 됨')
else:
    for c in ('A10020747', 'A10026014', 'A10022544'):
        try:
            print('건축물대장', c, info.book('11400', *fee.LOTS[c]), flush=True)
        except Exception as e:
            print('건축물대장', c, '못 받음', e, flush=True)
