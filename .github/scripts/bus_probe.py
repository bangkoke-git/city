#!/usr/bin/env python3
"""시험용(합치기 전에 지움): 급행을 넣은 시간표를 받아 그대로 찍음"""
import json, os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); r = subprocess.run([sys.executable, os.path.join(H, 'rail.py')]); print('끝', r.returncode)
print('JSON ' + open(os.path.join(H, '../../okjeong/rail.json'), encoding='utf-8').read())
