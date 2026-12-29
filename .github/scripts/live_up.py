#!/usr/bin/env python3
"""전기차 충전기·응급실·역 주차장 중계 서버(.github/live/worker.js)를 Cloudflare에 올리고 켬 → https://yangju-live.<공개 주소 이름>.workers.dev. GitHub Actions(live_up.yml)에서만 돌림"""
import os, runpy
H = os.path.dirname(os.path.abspath(__file__))
U = runpy.run_path(os.path.join(H, 'rail_up.py'))
U['up']('yangju-live', open(os.path.join(H, '../live/worker.js'), encoding='utf-8').read(), U['G'], 'LIVE', 'Live', ['h', 'e', 'p'])
