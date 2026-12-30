#!/usr/bin/env python3
"""광역버스·시내버스 실시간 중계 서버(.github/bus/worker.js)를 Cloudflare에 올리고 켬 → https://yangju-bus.<공개 주소 이름>.workers.dev. GitHub Actions(bus_up.yml)에서만 돌림.
노선과 정류장 목록은 okjeong/bus.json(광역)과 cbus.json(시내)에서 읽어 넣음(지도와 같은 차례). 둘 가운데 하나라도 고치면 다시 올려야 함(bus_up.yml이 저절로)"""
import json, os, runpy
H = os.path.dirname(os.path.abspath(__file__))
U = runpy.run_path(os.path.join(H, 'rail_up.py'))
D = json.load(open(os.path.join(H, '../../okjeong/bus.json'), encoding='utf-8'))
C = json.load(open(os.path.join(H, '../../okjeong/cbus.json'), encoding='utf-8'))
js = open(os.path.join(H, '../bus/worker.js'), encoding='utf-8').read()
for tag, v in (('R', [r[0] for r in D['R']]), ('S', [s[0] for s in D['S']]), ('C', [r[0] for r in C['R']]), ('D', [s[0] for s in C['S'] if len(s) > 1])):
    a, b = f'/*@{tag}*/[]/*@*/', json.dumps(v, separators=(',', ':'))
    assert js.count(a) == 1
    js = js.replace(a, b)
U['up']('yangju-bus', js, U['G'], 'BUS', 'Bus', ['l?i=0', 's?i=' + D['S'][len(D['S']) // 2][0], 'r?i=0', 'r?i=' + C['R'][0][0]])
