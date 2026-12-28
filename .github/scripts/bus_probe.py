#!/usr/bin/env python3
"""시험용(올리기 전에 지움): 1호선 급행을 시간표에서 가려낼 수 있는지. 급행은 녹양·가능에 안 서므로 양주에 있고 녹양에 없는 열차 = 급행"""
import json, os, sys, time, urllib.parse, urllib.request
import types
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rail.py'); rail = types.ModuleType('rail'); rail.__file__ = F; exec(open(F, encoding='utf-8').read().split('def main():')[0], rail.__dict__)
hm = lambda s: f'{s // 3600 % 24:02d}:{s // 60 % 60:02d}'
r = rail.ask('MTRKR1106', '01', 'U'); print('RAW', json.dumps(r[:2] if r else r, ensure_ascii=False))
G = {}
for code, nm in (('MTRKR1107', '양주'), ('MTRKR1108', '녹양'), ('MTRKR1109', '가능'), ('MTRKR1110', '의정부')):
    for day in ('01', '03'):
        for w in 'UD':
            L = rail.ask(code, day, w) or []; time.sleep(.6)
            G[nm, day, w] = sorted([rail.sec(a.get('depTime')) or rail.sec(a.get('arrTime')), str(a.get('endSubwayStationNm') or '')] for a in L); print('N', nm, day, w, len(L), {str(a.get('subwayStationNm')) for a in L}, flush=True)
for day in ('01', '03'):
    for w in 'UD':
        for o in ('녹양', '가능'):
            s = 1 if w == 'D' else -1; ex = [(hm(t), d) for t, d in G['양주', day, w] if not any(e == d and 60 < s * (u - t) < 480 for u, e in G[o, day, w])]
            print('EX', day, w, o, len(ex), json.dumps(ex, ensure_ascii=False))
u = urllib.request.Request('https://yangju-rail.yangju3d.workers.dev/', headers={'Origin': 'https://bangkoke-git.github.io', 'User-Agent': 'Mozilla/5.0'})
for _ in range(8):
    try:
        for t in json.loads(urllib.request.urlopen(u, timeout=20).read())['t']:
            if t[6]: print('LIVE', t[:4], hm(t[5] + 32400), '급행')
    except Exception as e: print(type(e).__name__)
    time.sleep(30)
