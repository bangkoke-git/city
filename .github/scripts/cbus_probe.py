#!/usr/bin/env python3
"""시내버스 자료가 받아지는지 한 번 보는 시험(지도에는 안 쓰임, 합치기 전에 지움). 공공데이터포털의 열린 파일만 받음, 열쇠 없음"""
import re, sys
sys.path.insert(0, '.github/scripts')
import park
pg = '/data/15124068/fileData.do'; h = park.get(pg, pg).decode('utf-8', 'replace')
for m in re.finditer(r'(?i)[^\n]*(down|바로가기|gg\.go\.kr|URL|uddi)[^\n]*', h): print(m[0].strip()[:260])
