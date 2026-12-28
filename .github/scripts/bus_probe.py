#!/usr/bin/env python3
"""시험용(합치기 전에 지움): 광역버스 중계 서버를 처음 올리고 답을 봄"""
import os, subprocess, sys
print('끝', subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bus_up.py')]).returncode)
