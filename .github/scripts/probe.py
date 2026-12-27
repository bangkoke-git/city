#!/usr/bin/env python3
# 잠깐 쓰는 조사(PR 전에 지움): 연결되는 컴퓨터면 단지 기본 정보를 바로 받아 찍음
import sys
import fee
if not fee.reachable():
    sys.exit('이 컴퓨터는 정부 서버에 연결 안 됨')
sys.argv.append('--full')
import info
sys.exit(info.main() and 0)
