#!/usr/bin/env python3
"""시험용(합치기 전에 지움): 하루 횟수를 묻는 길이 되는지 봄(실패로 끝내지 않음)"""
import os, subprocess, sys
for w in ('bus', 'rail'):
    print(w, subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cap.py'), w]).returncode, flush=True)
